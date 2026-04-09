"use client";

import { CalendarRange, Filter, Search, WalletCards } from "lucide-react";

export function TransactionsFilterBar({
  search,
  minAmount,
  riskLevel,
  provider,
  channel,
  dateFrom,
  dateTo,
  providerOptions,
  channelOptions,
  onSearchChange,
  onMinAmountChange,
  onRiskLevelChange,
  onProviderChange,
  onChannelChange,
  onDateFromChange,
  onDateToChange
}: {
  search: string;
  minAmount: string;
  riskLevel: string;
  provider: string;
  channel: string;
  dateFrom: string;
  dateTo: string;
  providerOptions: string[];
  channelOptions: string[];
  onSearchChange: (value: string) => void;
  onMinAmountChange: (value: string) => void;
  onRiskLevelChange: (value: string) => void;
  onProviderChange: (value: string) => void;
  onChannelChange: (value: string) => void;
  onDateFromChange: (value: string) => void;
  onDateToChange: (value: string) => void;
}) {
  return (
    <div className="grid gap-3 xl:grid-cols-[1.2fr_0.45fr_0.36fr_0.38fr_0.38fr_0.42fr_0.42fr]">
      <label className="flex items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3">
        <Search className="h-4 w-4 text-slate-400" />
        <div className="min-w-0 flex-1">
          <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Search</p>
          <input
            value={search}
            onChange={(event) => onSearchChange(event.target.value)}
            placeholder="Reference, sender, beneficiary, wallet"
            className="mt-1 w-full bg-transparent text-sm text-white outline-none placeholder:text-slate-500"
          />
        </div>
      </label>

      <label className="flex items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3">
        <WalletCards className="h-4 w-4 text-helix-gold" />
        <div className="min-w-0 flex-1">
          <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Min Amount</p>
          <input
            value={minAmount}
            onChange={(event) => onMinAmountChange(event.target.value)}
            type="number"
            min="0"
            placeholder="0"
            className="mt-1 w-full bg-transparent text-sm text-white outline-none placeholder:text-slate-500"
          />
        </div>
      </label>

      <label className="flex items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3">
        <Filter className="h-4 w-4 text-helix-rose" />
        <div className="min-w-0 flex-1">
          <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Risk</p>
          <select
            value={riskLevel}
            onChange={(event) => onRiskLevelChange(event.target.value)}
            className="mt-1 w-full bg-transparent text-sm font-medium text-white outline-none"
          >
            <option value="all" className="bg-slate-950 text-white">
              All Risk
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

      <label className="rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3">
        <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Provider</p>
        <select
          value={provider}
          onChange={(event) => onProviderChange(event.target.value)}
          className="mt-1 w-full bg-transparent text-sm font-medium text-white outline-none"
        >
          <option value="all" className="bg-slate-950 text-white">
            All
          </option>
          {providerOptions.map((option) => (
            <option key={option} value={option} className="bg-slate-950 text-white">
              {option}
            </option>
          ))}
        </select>
      </label>

      <label className="rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3">
        <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Channel</p>
        <select
          value={channel}
          onChange={(event) => onChannelChange(event.target.value)}
          className="mt-1 w-full bg-transparent text-sm font-medium text-white outline-none"
        >
          <option value="all" className="bg-slate-950 text-white">
            All
          </option>
          {channelOptions.map((option) => (
            <option key={option} value={option} className="bg-slate-950 text-white">
              {option}
            </option>
          ))}
        </select>
      </label>

      <label className="flex items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3">
        <CalendarRange className="h-4 w-4 text-helix-teal" />
        <div className="min-w-0 flex-1">
          <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Date From</p>
          <input
            value={dateFrom}
            onChange={(event) => onDateFromChange(event.target.value)}
            type="date"
            className="mt-1 w-full bg-transparent text-sm text-white outline-none"
          />
        </div>
      </label>

      <label className="flex items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3">
        <CalendarRange className="h-4 w-4 text-helix-teal" />
        <div className="min-w-0 flex-1">
          <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Date To</p>
          <input
            value={dateTo}
            onChange={(event) => onDateToChange(event.target.value)}
            type="date"
            className="mt-1 w-full bg-transparent text-sm text-white outline-none"
          />
        </div>
      </label>
    </div>
  );
}
