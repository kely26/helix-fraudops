"use client";

import { Clock3, Shield, Siren, WalletCards } from "lucide-react";

import type { DashboardAnalytics } from "@/types";

import { useDashboardAnalytics } from "@/hooks/use-monitoring-data";
import { formatCompactNumber, formatCurrency, formatMinutes, formatPercentage } from "@/lib/format";
import { BarDistributionChart } from "@/components/charts/bar-distribution-chart";
import { HeatmapChart } from "@/components/charts/heatmap-chart";
import { LineTrendChart } from "@/components/charts/line-trend-chart";
import { EmptyState } from "@/components/shared/empty-state";
import { PageHeader } from "@/components/shared/page-header";
import { Panel } from "@/components/shared/panel";
import { RefreshButton } from "@/components/shared/refresh-button";
import { SummaryCard } from "@/components/shared/summary-card";

const analyticsQuery = { top_n: 5 };

export function AnalyticsWorkspace({ initialAnalytics }: { initialAnalytics: DashboardAnalytics }) {
  const { data, isLoading, refresh, error } = useDashboardAnalytics(analyticsQuery, initialAnalytics);
  const analytics = data ?? initialAnalytics;

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Leadership View"
        title="Analytics"
        description="Track fraud trend over time, top risky entities, response performance, and case resolution outcomes across the monitored environment."
        actions={<RefreshButton onClick={() => void refresh()} loading={isLoading} />}
      />

      {error ? <EmptyState title="Unable to refresh analytics" description={error} /> : null}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <SummaryCard
          label="Transactions In Scope"
          value={formatCompactNumber(analytics.summary.total_transactions_ingested)}
          helper="Transactions included in the current analytics filter window."
          icon={<WalletCards className="h-4 w-4 text-helix-teal" />}
        />
        <SummaryCard
          label="Critical Alerts"
          value={String(analytics.alerts_by_severity.find((item) => item.key === "critical")?.count ?? 0)}
          helper="Critical-severity alerts from the current dataset."
          accent="rose"
          icon={<Siren className="h-4 w-4 text-helix-rose" />}
        />
        <SummaryCard
          label="Analyst Response"
          value={formatMinutes(analytics.average_analyst_response_time.average_minutes)}
          helper="Average time from detection to analyst intervention."
          accent="sky"
          icon={<Clock3 className="h-4 w-4 text-sky-300" />}
        />
        <SummaryCard
          label="Resolution Rate"
          value={formatPercentage(analytics.case_resolution_statistics.resolution_rate)}
          helper="Closed-case resolution completion rate."
          accent="gold"
          icon={<Shield className="h-4 w-4 text-helix-gold" />}
        />
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.35fr_0.65fr]">
        <Panel title="Fraud trend over time" subtitle="Alert and suspicious volume trend for the current filter window.">
          <LineTrendChart points={analytics.fraud_trend} />
        </Panel>
        <Panel title="Alerts by status" subtitle="Operational queue mix across the current dataset.">
          <BarDistributionChart items={analytics.alerts_by_status} />
        </Panel>
      </div>

      <div className="grid gap-6 xl:grid-cols-[0.9fr_1.1fr]">
        <Panel title="Top risky wallets" subtitle="Highest-risk source wallets ranked by transaction behavior.">
          <div className="space-y-3">
            {analytics.top_risky_wallets.map((wallet) => (
              <div
                key={wallet.wallet_account_id}
                className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-4"
              >
                <div className="flex items-center justify-between gap-4">
                  <div>
                    <p className="font-medium text-white">{wallet.account_number_masked}</p>
                    <p className="text-sm text-slate-400">{wallet.provider}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-lg font-semibold text-white">
                      {wallet.max_transaction_risk_score.toFixed(0)}
                    </p>
                    <p className="text-xs text-slate-400">max risk score</p>
                  </div>
                </div>
                <p className="mt-3 text-sm text-slate-300">
                  {wallet.suspicious_transaction_count} suspicious transactions across{" "}
                  {wallet.total_transactions} observations.
                </p>
              </div>
            ))}
          </div>
        </Panel>

        <Panel title="Daily transaction heatmap" subtitle="Hourly transaction counts from the current analytics slice.">
          <HeatmapChart cells={analytics.daily_transaction_heatmap} />
        </Panel>
      </div>

      <Panel title="Fraud loss prevented estimate" subtitle="Placeholder estimate until the final finance methodology is approved.">
        <div className="grid gap-4 md:grid-cols-2">
          <div className="rounded-[1.5rem] border border-white/10 bg-white/[0.03] p-5">
            <p className="text-[11px] uppercase tracking-[0.22em] text-slate-400">Estimated Prevented Value</p>
            <p className="mt-3 text-3xl font-semibold text-white">
              {formatCurrency(
                analytics.fraud_loss_prevented_estimate.estimated_amount,
                analytics.fraud_loss_prevented_estimate.currency
              )}
            </p>
          </div>
          <div className="rounded-[1.5rem] border border-white/10 bg-white/[0.03] p-5">
            <p className="text-[11px] uppercase tracking-[0.22em] text-slate-400">Methodology</p>
            <p className="mt-3 text-sm leading-7 text-slate-300">
              {analytics.fraud_loss_prevented_estimate.methodology}
            </p>
          </div>
        </div>
      </Panel>
    </div>
  );
}
