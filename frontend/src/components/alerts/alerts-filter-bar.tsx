"use client";

import { Search, ShieldAlert, Workflow } from "lucide-react";

export function AlertsFilterBar({
  search,
  severity,
  status,
  onSearchChange,
  onSeverityChange,
  onStatusChange
}: {
  search: string;
  severity: string;
  status: string;
  onSearchChange: (value: string) => void;
  onSeverityChange: (value: string) => void;
  onStatusChange: (value: string) => void;
}) {
  return (
    <div className="grid gap-3 lg:grid-cols-[1.35fr_0.32fr_0.33fr]">
      <label className="flex items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3">
        <Search className="h-4 w-4 text-slate-400" />
        <div className="min-w-0 flex-1">
          <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Search Queue</p>
          <input
            value={search}
            onChange={(event) => onSearchChange(event.target.value)}
            placeholder="Wallet ID, transaction ID, customer ID, rule code"
            className="mt-1 w-full bg-transparent text-sm text-white outline-none placeholder:text-slate-500"
          />
        </div>
      </label>

      <label className="flex items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3">
        <ShieldAlert className="h-4 w-4 text-helix-rose" />
        <div className="min-w-0 flex-1">
          <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Severity</p>
          <select
            value={severity}
            onChange={(event) => onSeverityChange(event.target.value)}
            className="mt-1 w-full bg-transparent text-sm font-medium text-white outline-none"
          >
            <option value="all" className="bg-slate-950 text-white">
              All Severities
            </option>
            <option value="critical" className="bg-slate-950 text-white">
              Critical
            </option>
            <option value="high" className="bg-slate-950 text-white">
              High
            </option>
            <option value="medium" className="bg-slate-950 text-white">
              Medium
            </option>
            <option value="low" className="bg-slate-950 text-white">
              Low
            </option>
          </select>
        </div>
      </label>

      <label className="flex items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3">
        <Workflow className="h-4 w-4 text-helix-teal" />
        <div className="min-w-0 flex-1">
          <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Status</p>
          <select
            value={status}
            onChange={(event) => onStatusChange(event.target.value)}
            className="mt-1 w-full bg-transparent text-sm font-medium text-white outline-none"
          >
            <option value="all" className="bg-slate-950 text-white">
              All Statuses
            </option>
            <option value="open" className="bg-slate-950 text-white">
              Open
            </option>
            <option value="under_review" className="bg-slate-950 text-white">
              Under Review
            </option>
            <option value="escalated" className="bg-slate-950 text-white">
              Escalated
            </option>
            <option value="false_positive" className="bg-slate-950 text-white">
              False Positive
            </option>
            <option value="confirmed_fraud" className="bg-slate-950 text-white">
              Confirmed Fraud
            </option>
            <option value="resolved" className="bg-slate-950 text-white">
              Resolved
            </option>
          </select>
        </div>
      </label>
    </div>
  );
}
