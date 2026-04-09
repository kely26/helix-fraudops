"use client";

import { MapPin, Smartphone, TriangleAlert, UserRound, Wallet } from "lucide-react";

import type { Transaction } from "@/types";

import { useTransactionRiskExplanation } from "@/hooks/use-monitoring-data";
import { EmptyState } from "@/components/shared/empty-state";
import { RiskExplanationPanel } from "@/components/shared/risk-explanation-panel";
import { StatusPill } from "@/components/shared/status-pill";
import { formatCurrency, formatDate, titleCase } from "@/lib/format";

function buildIndicators(transaction: Transaction) {
  const indicators: string[] = [];
  const riskScore = Number(transaction.risk_score);
  const anomalyScore = Number(transaction.anomaly_score);
  const amount = Number(transaction.amount);

  if (transaction.sim_swap_flag) {
    indicators.push("SIM swap flag present");
  }
  if (transaction.risk_level === "high" || transaction.risk_level === "critical") {
    indicators.push("High engine risk");
  }
  if (anomalyScore >= 70) {
    indicators.push("Behavioral anomaly spike");
  }
  if (amount >= 500000) {
    indicators.push("High-value transfer");
  }
  if (!transaction.device_id) {
    indicators.push("Missing device identifier");
  }
  if (riskScore >= 90) {
    indicators.push("Critical review threshold crossed");
  }

  return indicators;
}

export function TransactionDetailPanel({ transaction }: { transaction?: Transaction }) {
  const { data: explanation, isLoading: explanationLoading } = useTransactionRiskExplanation(
    transaction?.id ?? null
  );

  if (!transaction) {
    return (
      <div className="rounded-[2rem] border border-white/10 bg-slate-950/45 p-6 shadow-panel backdrop-blur-xl">
        <EmptyState
          title="Select a transaction"
          description="Pick a row from the explorer to inspect parties, device context, geolocation metadata, and suspicious indicators."
        />
      </div>
    );
  }

  const indicators = buildIndicators(transaction);

  return (
    <aside className="rounded-[2rem] border border-white/10 bg-slate-950/45 p-6 shadow-panel backdrop-blur-xl">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-[11px] uppercase tracking-[0.24em] text-helix-teal">Transaction Detail</p>
          <h2 className="mt-3 text-2xl font-semibold text-white">{transaction.external_transaction_id}</h2>
          <p className="mt-2 text-sm text-slate-400">
            {titleCase(transaction.transaction_type)} via {titleCase(transaction.channel)}
          </p>
        </div>
        <StatusPill value={transaction.risk_level} />
      </div>

      <div className="mt-5 grid gap-3 sm:grid-cols-2">
        <div className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] p-4">
          <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Amount</p>
          <p className="mt-2 text-xl font-semibold text-white">
            {formatCurrency(transaction.amount, transaction.currency)}
          </p>
          {transaction.fee_amount ? (
            <p className="mt-1 text-xs text-slate-400">
              Fee {formatCurrency(transaction.fee_amount, transaction.currency)}
            </p>
          ) : null}
        </div>
        <div className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] p-4">
          <p className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Risk Scores</p>
          <p className="mt-2 text-xl font-semibold text-white">{Number(transaction.risk_score).toFixed(0)}</p>
          <p className="mt-1 text-xs text-slate-400">
            Anomaly {Number(transaction.anomaly_score).toFixed(0)}
          </p>
        </div>
      </div>

      <div className="mt-6 space-y-3">
        <div className="flex items-start gap-3 rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-4">
          <UserRound className="mt-0.5 h-4 w-4 text-sky-300" />
          <div className="min-w-0 flex-1">
            <p className="text-sm font-medium text-white">Sender</p>
            <p className="mt-1 text-sm text-slate-300">
              {transaction.initiated_by_customer_name ?? "Unknown customer"}
            </p>
            <p className="mt-1 text-xs text-slate-400">
              Wallet {transaction.source_account_masked ?? transaction.source_account_id ?? "Unknown"}
            </p>
          </div>
        </div>

        <div className="flex items-start gap-3 rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-4">
          <Wallet className="mt-0.5 h-4 w-4 text-helix-gold" />
          <div className="min-w-0 flex-1">
            <p className="text-sm font-medium text-white">Beneficiary</p>
            <p className="mt-1 text-sm text-slate-300">
              {transaction.beneficiary_customer_name ?? "Unknown customer"}
            </p>
            <p className="mt-1 text-xs text-slate-400">
              Wallet {transaction.destination_account_masked ?? transaction.destination_account_id ?? "Unknown"}
            </p>
          </div>
        </div>
      </div>

      <div className="mt-6 grid gap-3">
        <div className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-4">
          <div className="flex items-center gap-2">
            <Smartphone className="h-4 w-4 text-helix-teal" />
            <p className="text-sm font-medium text-white">Device Metadata</p>
          </div>
          <div className="mt-3 space-y-2 text-sm text-slate-300">
            <p>Device ID: {transaction.device_id ?? "Not captured"}</p>
            <p>Provider: {transaction.telecom_provider ?? "Unknown"}</p>
            <p>Channel: {titleCase(transaction.channel)}</p>
            <p>Status: {titleCase(transaction.status)}</p>
          </div>
        </div>

        <div className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-4">
          <div className="flex items-center gap-2">
            <MapPin className="h-4 w-4 text-helix-gold" />
            <p className="text-sm font-medium text-white">Geolocation Metadata</p>
          </div>
          <div className="mt-3 space-y-2 text-sm text-slate-300">
            <p>
              Location:{" "}
              {[transaction.location_city, transaction.location_region, transaction.location_country]
                .filter(Boolean)
                .join(", ") || "Not captured"}
            </p>
            <p>Source: {transaction.location_source ? titleCase(transaction.location_source) : "Unknown"}</p>
            <p>Occurred: {formatDate(transaction.occurred_at)}</p>
            <p>Processed: {transaction.processed_at ? formatDate(transaction.processed_at) : "Pending"}</p>
          </div>
        </div>
      </div>

      <div className="mt-6">
        <div className="flex items-center gap-2">
          <TriangleAlert className="h-4 w-4 text-helix-rose" />
          <h3 className="text-lg font-semibold text-white">Suspicious Indicators</h3>
        </div>
        <div className="mt-4 space-y-3">
          {indicators.length === 0 ? (
            <EmptyState
              title="No elevated indicators"
              description="This transaction does not currently show strong suspicious markers in the explorer view."
            />
          ) : (
            indicators.map((indicator) => (
              <div
                key={indicator}
                className="rounded-[1.25rem] border border-rose-400/20 bg-rose-500/10 px-4 py-3 text-sm text-rose-50"
              >
                {indicator}
              </div>
            ))
          )}
        </div>
      </div>

      <div className="mt-6">
        <RiskExplanationPanel explanation={explanation} loading={explanationLoading} compact />
      </div>
    </aside>
  );
}
