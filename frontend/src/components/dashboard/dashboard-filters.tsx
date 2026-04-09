"use client";

import { CalendarRange, Building2, Filter } from "lucide-react";

const dateRangeOptions = [
  { value: "24h", label: "Last 24 Hours" },
  { value: "7d", label: "Last 7 Days" },
  { value: "30d", label: "Last 30 Days" },
  { value: "90d", label: "Last 90 Days" }
] as const;

const providerOptions = [
  { value: "all", label: "All Providers" },
  { value: "MTN Mobile Money", label: "MTN Mobile Money" },
  { value: "Airtel Money", label: "Airtel Money" },
  { value: "Vodacom M-Pesa", label: "Vodacom M-Pesa" }
] as const;

export function DashboardFilters({
  dateRange,
  provider,
  onDateRangeChange,
  onProviderChange
}: {
  dateRange: string;
  provider: string;
  onDateRangeChange: (value: string) => void;
  onProviderChange: (value: string) => void;
}) {
  return (
    <section className="rounded-[1.75rem] border border-white/10 bg-slate-950/45 p-4 shadow-panel backdrop-blur-xl">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <div className="flex items-center gap-2 text-[11px] uppercase tracking-[0.24em] text-slate-400">
            <Filter className="h-3.5 w-3.5" />
            Quick Filters
          </div>
          <p className="mt-2 text-sm leading-6 text-slate-300">
            Re-scope the command surface by time horizon and provider without leaving the dashboard.
          </p>
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          <label className="flex min-w-[220px] items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3">
            <CalendarRange className="h-4 w-4 text-helix-teal" />
            <div className="min-w-0 flex-1">
              <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Date Range</p>
              <select
                value={dateRange}
                onChange={(event) => onDateRangeChange(event.target.value)}
                className="mt-1 w-full bg-transparent text-sm font-medium text-white outline-none"
              >
                {dateRangeOptions.map((option) => (
                  <option key={option.value} value={option.value} className="bg-slate-950 text-white">
                    {option.label}
                  </option>
                ))}
              </select>
            </div>
          </label>

          <label className="flex min-w-[220px] items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3">
            <Building2 className="h-4 w-4 text-helix-gold" />
            <div className="min-w-0 flex-1">
              <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Provider</p>
              <select
                value={provider}
                onChange={(event) => onProviderChange(event.target.value)}
                className="mt-1 w-full bg-transparent text-sm font-medium text-white outline-none"
              >
                {providerOptions.map((option) => (
                  <option key={option.value} value={option.value} className="bg-slate-950 text-white">
                    {option.label}
                  </option>
                ))}
              </select>
            </div>
          </label>
        </div>
      </div>
    </section>
  );
}
