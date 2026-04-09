"use client";

import { ArrowUpRight, Clock3, ShieldAlert, UserPlus, XCircle } from "lucide-react";

import type { AlertDetail } from "@/types";

import { useTransactionRiskExplanation } from "@/hooks/use-monitoring-data";
import { EmptyState } from "@/components/shared/empty-state";
import { RiskExplanationPanel } from "@/components/shared/risk-explanation-panel";
import { StatusPill } from "@/components/shared/status-pill";
import { formatDate, formatRelativeTime, titleCase } from "@/lib/format";

export function AlertDetailDrawer({
  detail,
  loading,
  onAssign,
  onEscalate,
  onClose
}: {
  detail?: AlertDetail;
  loading?: boolean;
  onAssign: () => void;
  onEscalate: () => void;
  onClose: () => void;
}) {
  const { data: explanation, isLoading: explanationLoading } = useTransactionRiskExplanation(
    detail?.transaction_id ?? null
  );

  if (loading && !detail) {
    return (
      <div className="rounded-[2rem] border border-white/10 bg-slate-950/45 p-6 shadow-panel backdrop-blur-xl">
        <div className="animate-pulse space-y-4">
          <div className="h-6 w-1/2 rounded-full bg-white/10" />
          <div className="h-24 rounded-[1.5rem] bg-white/[0.04]" />
          <div className="h-40 rounded-[1.5rem] bg-white/[0.04]" />
        </div>
      </div>
    );
  }

  if (!detail) {
    return (
      <div className="rounded-[2rem] border border-white/10 bg-slate-950/45 p-6 shadow-panel backdrop-blur-xl">
        <EmptyState
          title="Select an alert"
          description="Open an alert from the triage table to inspect signal context, assignment state, and the event timeline."
        />
      </div>
    );
  }

  const timeline = [...detail.timeline].sort(
    (left, right) => new Date(right.occurred_at).getTime() - new Date(left.occurred_at).getTime()
  );

  return (
    <aside className="rounded-[2rem] border border-white/10 bg-slate-950/45 p-6 shadow-panel backdrop-blur-xl">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-[11px] uppercase tracking-[0.24em] text-helix-teal">Alert Detail</p>
          <h2 className="mt-3 text-2xl font-semibold text-white">{detail.title}</h2>
          <p className="mt-3 text-sm leading-7 text-slate-300">{detail.description}</p>
        </div>
        <ShieldAlert className="mt-1 h-5 w-5 text-helix-rose" />
      </div>

      <div className="mt-5 flex flex-wrap gap-2">
        <StatusPill value={detail.severity} />
        <StatusPill value={detail.status} />
      </div>

      <div className="mt-6 grid gap-3 sm:grid-cols-2">
        <button
          type="button"
          onClick={onAssign}
          className="flex items-center justify-center gap-2 rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-sm font-medium text-white transition hover:bg-white/[0.08]"
        >
          <UserPlus className="h-4 w-4" />
          Assign
        </button>
        <button
          type="button"
          onClick={onEscalate}
          className="flex items-center justify-center gap-2 rounded-2xl border border-fuchsia-400/20 bg-fuchsia-500/10 px-4 py-3 text-sm font-medium text-fuchsia-100 transition hover:bg-fuchsia-500/15"
        >
          <ArrowUpRight className="h-4 w-4" />
          Escalate
        </button>
        <button
          type="button"
          onClick={onClose}
          className="sm:col-span-2 flex items-center justify-center gap-2 rounded-2xl border border-rose-400/20 bg-rose-500/10 px-4 py-3 text-sm font-medium text-rose-100 transition hover:bg-rose-500/15"
        >
          <XCircle className="h-4 w-4" />
          Close Alert
        </button>
      </div>

      <div className="mt-6 grid gap-3">
        {[
          ["Rule Code", detail.rule_code],
          ["Transaction ID", detail.transaction_id],
          ["Customer ID", detail.customer_id],
          ["Wallet ID", detail.account_id],
          ["Assigned To", detail.assigned_to_user_id ?? "Unassigned"],
          ["Case", detail.case_id ?? "No linked case"],
          ["Detected", formatDate(detail.detected_at)],
          ["Updated", formatRelativeTime(detail.updated_at)]
        ].map(([label, value]) => (
          <div
            key={label}
            className="flex items-start justify-between gap-4 rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-3"
          >
            <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">{label}</p>
            <p className="max-w-[60%] text-right text-sm text-white">{value}</p>
          </div>
        ))}
      </div>

      {detail.resolution_reason ? (
        <div className="mt-6 rounded-[1.5rem] border border-emerald-400/15 bg-emerald-500/10 p-4">
          <p className="text-[11px] uppercase tracking-[0.2em] text-emerald-100/80">Resolution</p>
          <p className="mt-2 text-sm leading-7 text-emerald-50">{detail.resolution_reason}</p>
        </div>
      ) : null}

      <div className="mt-6">
        <RiskExplanationPanel explanation={explanation} loading={explanationLoading} compact />
      </div>

      <div className="mt-8">
        <div className="flex items-center gap-2">
          <Clock3 className="h-4 w-4 text-slate-400" />
          <h3 className="text-lg font-semibold text-white">Timeline</h3>
        </div>

        <div className="mt-4 space-y-3">
          {timeline.length === 0 ? (
            <EmptyState
              title="No timeline events yet"
              description="Workflow actions, assignments, and resolution events will appear here."
            />
          ) : (
            timeline.map((event) => (
              <div
                key={event.id}
                className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-4"
              >
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <p className="font-medium text-white">{titleCase(event.action)}</p>
                    <p className="mt-1 text-xs text-slate-400">
                      {event.actor_user_id ?? "System"} • {formatDate(event.occurred_at)}
                    </p>
                  </div>
                  {event.new_status ? <StatusPill value={event.new_status} /> : null}
                </div>
                {event.note ? <p className="mt-3 text-sm leading-6 text-slate-300">{event.note}</p> : null}
              </div>
            ))
          )}
        </div>
      </div>
    </aside>
  );
}
