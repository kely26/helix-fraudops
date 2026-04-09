"use client";

import { useMemo, useState } from "react";
import { Activity, AlertTriangle, Radar, Wallet } from "lucide-react";

import type {
  Alert,
  DashboardAnalytics,
  DashboardOverview,
  FraudCaseSummary,
  Page,
  Transaction
} from "@/types";

import {
  useAlertsFeed,
  useCasesFeed,
  useDashboardAnalytics,
  useDashboardOverview,
  useTransactionsFeed
} from "@/hooks/use-monitoring-data";
import {
  formatCompactNumber,
  formatCurrency,
  formatDate,
  formatPercentage,
  formatRelativeTime
} from "@/lib/format";
import { DataTable } from "@/components/shared/data-table";
import { DashboardFilters } from "@/components/dashboard/dashboard-filters";
import { HeroBanner } from "@/components/dashboard/hero-banner";
import { MetricGrid } from "@/components/dashboard/metric-grid";
import { PageHeader } from "@/components/shared/page-header";
import { Panel } from "@/components/shared/panel";
import { RefreshButton } from "@/components/shared/refresh-button";
import { StatusPill } from "@/components/shared/status-pill";
import { SummaryCard } from "@/components/shared/summary-card";
import { BarDistributionChart } from "@/components/charts/bar-distribution-chart";
import { LineTrendChart } from "@/components/charts/line-trend-chart";
import { EmptyState } from "@/components/shared/empty-state";

function resolveDateRangeWindow(dateRange: string) {
  const end = new Date();
  const start = new Date(end);

  const dayMap: Record<string, number> = {
    "24h": 1,
    "7d": 7,
    "30d": 30,
    "90d": 90
  };

  start.setUTCDate(start.getUTCDate() - (dayMap[dateRange] ?? 7));
  return {
    date_from: start.toISOString(),
    date_to: end.toISOString()
  };
}

export function CommandCenterWorkspace({
  initialOverview,
  initialAnalytics,
  initialAlerts,
  initialTransactions,
  initialCases
}: {
  initialOverview: DashboardOverview;
  initialAnalytics: DashboardAnalytics;
  initialAlerts: Page<Alert>;
  initialTransactions: Page<Transaction>;
  initialCases: Page<FraudCaseSummary>;
}) {
  const [dateRange, setDateRange] = useState("7d");
  const [provider, setProvider] = useState(initialAnalytics.filters.provider ?? "all");

  const analyticsQuery = useMemo(() => {
    const window = resolveDateRangeWindow(dateRange);
    return {
      top_n: 5,
      date_from: window.date_from,
      date_to: window.date_to,
      provider: provider === "all" ? undefined : provider
    };
  }, [dateRange, provider]);

  const alertQuery = useMemo(
    () => ({
      page: 1,
      page_size: 6,
      status: "open",
      min_score: 50
    }),
    []
  );

  const transactionQuery = useMemo(
    () => ({
      page: 1,
      page_size: 6,
      sort_by: "risk_score",
      sort_order: "desc",
      min_risk_score: 40
    }),
    []
  );

  const casesQuery = useMemo(
    () => ({
      page: 1,
      page_size: 5,
      sort_by: "created_at",
      sort_order: "desc"
    }),
    []
  );

  const overview = useDashboardOverview(initialOverview);
  const analytics = useDashboardAnalytics(analyticsQuery, initialAnalytics);
  const alerts = useAlertsFeed(alertQuery, initialAlerts);
  const transactions = useTransactionsFeed(transactionQuery, initialTransactions);
  const cases = useCasesFeed(casesQuery, initialCases);

  const isRefreshing =
    overview.isLoading ||
    analytics.isLoading ||
    alerts.isLoading ||
    transactions.isLoading ||
    cases.isLoading;

  async function refreshAll() {
    await Promise.all([
      overview.refresh(),
      analytics.refresh(),
      alerts.refresh(),
      transactions.refresh(),
      cases.refresh()
    ]);
  }

  const analyticsData = analytics.data ?? initialAnalytics;
  const overviewData = overview.data ?? initialOverview;
  const alertItems = alerts.data?.items ?? initialAlerts.items;
  const transactionItems = transactions.data?.items ?? initialTransactions.items;
  const caseItems = cases.data?.items ?? initialCases.items;
  const workspaceError =
    overview.error || analytics.error || alerts.error || transactions.error || cases.error;

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Live Operations"
        title="Fraud command center"
        description="Monitor fraud pressure, recent high-risk activity, escalation momentum, and investigator workload from one analyst-focused control surface."
        actions={<RefreshButton onClick={refreshAll} loading={isRefreshing} />}
      />

      <DashboardFilters
        dateRange={dateRange}
        provider={provider}
        onDateRangeChange={setDateRange}
        onProviderChange={setProvider}
      />

      {workspaceError ? (
        <EmptyState
          title="Some live dashboard data is unavailable"
          description={workspaceError}
        />
      ) : null}

      <HeroBanner analytics={analyticsData} />

      <MetricGrid metrics={overviewData.metrics} />

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <SummaryCard
          label="Transactions Monitored"
          value={formatCompactNumber(analyticsData.summary.total_transactions_ingested)}
          helper="Transactions included in the current analytics slice."
          accent="teal"
          icon={<Wallet className="h-4 w-4 text-helix-teal" />}
        />
        <SummaryCard
          label="Critical Alerts"
          value={String(
            analyticsData.alerts_by_severity.find((item) => item.key === "critical")?.count ?? 0
          )}
          helper="Highest-severity alerts currently surfaced by the engine."
          accent="rose"
          icon={<AlertTriangle className="h-4 w-4 text-helix-rose" />}
        />
        <SummaryCard
          label="Open Cases"
          value={String(analyticsData.case_resolution_statistics.open_cases)}
          helper="Active investigations and pending external follow-ups."
          accent="sky"
          icon={<Radar className="h-4 w-4 text-sky-300" />}
        />
        <SummaryCard
          label="Resolution Rate"
          value={formatPercentage(analyticsData.case_resolution_statistics.resolution_rate)}
          helper="Closed-case completion rate for the active reporting window."
          accent="gold"
          icon={<Activity className="h-4 w-4 text-helix-gold" />}
        />
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.35fr_0.65fr]">
        <Panel
          title="Fraud trend"
          subtitle="Suspicious activity trend across the selected date range and provider slice."
        >
          <LineTrendChart points={analyticsData.fraud_trend} />
        </Panel>

        <Panel title="Alerts by severity" subtitle="Current raised-signal distribution by severity band.">
          <BarDistributionChart items={analyticsData.alerts_by_severity} />
        </Panel>
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.45fr_1fr]">
        <Panel
          title="Recent high-risk transactions"
          subtitle="Highest-scoring activity from the latest ingestion window."
        >
          <DataTable
            rows={transactionItems}
            rowKey={(row) => row.id}
            emptyMessage="No high-risk transactions available."
            columns={[
              {
                key: "transaction",
                header: "Transaction",
                render: (row) => (
                  <div>
                    <p className="font-medium text-white">{row.external_transaction_id}</p>
                    <p className="text-xs text-slate-400">
                      {row.initiated_by_customer_name} to {row.beneficiary_customer_name}
                    </p>
                  </div>
                )
              },
              {
                key: "amount",
                header: "Amount",
                render: (row) => formatCurrency(row.amount, row.currency)
              },
              {
                key: "location",
                header: "Location",
                render: (row) => row.location_country ?? "Unknown"
              },
              {
                key: "risk",
                header: "Risk",
                render: (row) => <StatusPill value={row.risk_level} />
              },
              {
                key: "time",
                header: "Occurred",
                render: (row) => formatDate(row.occurred_at)
              }
            ]}
          />
        </Panel>

        <Panel title="Top risky wallets" subtitle="Wallets with the strongest current suspicious-behavior profile.">
          <div className="space-y-3">
            {analyticsData.top_risky_wallets.slice(0, 5).map((wallet) => (
              <div
                key={wallet.wallet_account_id}
                className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-4"
              >
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <p className="font-medium text-white">{wallet.account_number_masked}</p>
                    <p className="text-sm text-slate-400">{wallet.provider}</p>
                  </div>
                  <StatusPill
                    value={
                      wallet.max_transaction_risk_score >= 90
                        ? "critical"
                        : wallet.max_transaction_risk_score >= 75
                          ? "high"
                          : "medium"
                    }
                  />
                </div>
                <div className="mt-3 flex items-center justify-between text-sm">
                  <span className="text-slate-400">Suspicious transactions</span>
                  <span className="font-semibold text-white">{wallet.suspicious_transaction_count}</span>
                </div>
                <div className="mt-2 flex items-center justify-between text-sm">
                  <span className="text-slate-400">Max risk score</span>
                  <span className="font-semibold text-white">
                    {wallet.max_transaction_risk_score.toFixed(0)}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </Panel>
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.1fr_0.9fr]">
        <Panel title="Recent alerts" subtitle="Current high-priority queue for analyst review and escalation.">
          <DataTable
            rows={alertItems}
            rowKey={(row) => row.id}
            emptyMessage="No open alerts currently require review."
            columns={[
              {
                key: "alert",
                header: "Alert",
                render: (row) => (
                  <div>
                    <p className="font-medium text-white">{row.title}</p>
                    <p className="text-xs text-slate-400">{row.rule_code}</p>
                  </div>
                )
              },
              {
                key: "severity",
                header: "Severity",
                render: (row) => <StatusPill value={row.severity} />
              },
              {
                key: "status",
                header: "Status",
                render: (row) => <StatusPill value={row.status} />
              },
              {
                key: "score",
                header: "Score",
                render: (row) => row.score.toFixed(0)
              }
            ]}
          />
        </Panel>

        <Panel title="Latest investigations" subtitle="Most recent case activity across the investigation desk.">
          <div className="space-y-3">
            {caseItems.map((fraudCase) => (
              <div
                key={fraudCase.id}
                className="flex items-center justify-between rounded-[1.35rem] border border-white/10 bg-white/[0.03] px-4 py-3"
              >
                <div>
                  <p className="font-medium text-white">{fraudCase.case_number}</p>
                  <p className="text-sm text-slate-400">{fraudCase.title}</p>
                  <p className="mt-1 text-xs text-slate-500">
                    {fraudCase.latest_event_at
                      ? `Updated ${formatRelativeTime(fraudCase.latest_event_at)}`
                      : `Opened ${formatDate(fraudCase.created_at)}`}
                  </p>
                </div>
                <div className="flex flex-col items-end gap-2">
                  <StatusPill value={fraudCase.status} />
                  <StatusPill value={fraudCase.priority} />
                </div>
              </div>
            ))}
          </div>
        </Panel>
      </div>
    </div>
  );
}
