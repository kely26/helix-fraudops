"use client";

import { Search, Workflow } from "lucide-react";

export function CasesFilterBar({
  search,
  status,
  onSearchChange,
  onStatusChange
}: {
  search: string;
  status: string;
  onSearchChange: (value: string) => void;
  onStatusChange: (value: string) => void;
}) {
  return (
    <div className="grid gap-3 lg:grid-cols-[1.4fr_0.45fr]">
      <label className="flex items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3">
        <Search className="h-4 w-4 text-slate-400" />
        <div className="min-w-0 flex-1">
          <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Search Cases</p>
          <input
            value={search}
            onChange={(event) => onSearchChange(event.target.value)}
            placeholder="Case number, title, summary"
            className="mt-1 w-full bg-transparent text-sm text-white outline-none placeholder:text-slate-500"
          />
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
            <option value="new" className="bg-slate-950 text-white">
              New
            </option>
            <option value="active" className="bg-slate-950 text-white">
              Active
            </option>
            <option value="pending_external_info" className="bg-slate-950 text-white">
              Pending External Info
            </option>
            <option value="confirmed_fraud" className="bg-slate-950 text-white">
              Confirmed Fraud
            </option>
            <option value="closed" className="bg-slate-950 text-white">
              Closed
            </option>
          </select>
        </div>
      </label>
    </div>
  );
}
